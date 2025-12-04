define(['backbone.paginator', 'models/stream'], function(PageableCollection, Stream) {

    return PageableCollection.extend({
        url: '/scope/stream',

        model: Stream,
        mode: 'client',
                                      
        state: {
            pageSize: 50,
        },
    })
  
})